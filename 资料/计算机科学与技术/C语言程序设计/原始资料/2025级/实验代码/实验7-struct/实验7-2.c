#include <stdio.h>

struct book {
	char bookID[100];
	char name[100];
	double price;
}; 

void input(struct book books[], int n);
double average(struct book books[], int n); 
int findMax(struct book books[], int n);
void print(struct book books[], int n);
void sort(struct book books[], int n); 

int main(){
	struct book books[4]={
		{"0101","Computer",0.0},{"0102","Pogramming",0.0},{"0103","math",0.0},{"0104","English",0.0}
	};
	int max,n=4;
	double aver;
	input(books,n);
	aver=average(books,n);
	printf("The average price is:%f\n",aver);
	max=findMax(books,n);
	printf("The detailed information of the most expensive book is listed below\n");
	printf("%-8s%-16s%.2f\n",books[max].bookID,books[max].name,books[max].price);
	print(books,n);
	sort(books,n);
	print(books,n);
	return 0;
}

void input(struct book books[], int n){
	int i=0;
	for(i=0;i<n;i++){
		printf("Please input book %s\'s price:\n",books[i].name);
		scanf("%lf",&books[i].price);
		printf("\n");
	}
}

double average(struct book books[], int n){
	int i=0;
	double sum=0,aver=0;
	for(i=0;i<n;i++){
		sum+=books[i].price;
	}
	aver=sum/(double)n;
	return aver;
}

int findMax(struct book books[], int n){
	int max=0,i;
	for(i=0;i<n;i++){
		if(books[max].price<books[i].price){
			max=i;
		}
	}
	return max;
}

void print(struct book books[], int n){
	int i=0;
	printf("书号\t书名\t\t价格\n");
	printf("--------------------------\n");
	for(i=0;i<n;i++){
		printf("%-8s%-16s%.2f\n",books[i].bookID,books[i].name,books[i].price);
	}
}

void sort(struct book books[], int n){
	int i,j;
	struct book p;
	for(i=1;i<n;i++){
		p=books[i];
		for(j=i-1;j>=0&&p.price<books[j].price;j--){
			books[j+1]=books[j];
		}
		books[j+1]=p;
	}
}
