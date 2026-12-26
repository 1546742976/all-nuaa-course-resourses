#include <stdio.h>

void statistic( int *a, int n, int *posinum_ptr, int *neganum_ptr);

int main(){
	int posi_num,nega_num,n;
	int a[100];
	int *p=a; 
	posi_num=0;
	nega_num=0;
	printf("Please input the total number in array:\n");
	scanf("%d",&n);
	for(p=a;p<a+n;p++){
		printf("Please input a number:\n");
		scanf("%d",p);
	}
	statistic(a,n,&posi_num,&nega_num);
	printf("There are %d posinum and %d neganum\n",posi_num,nega_num); 
	return 0;
}

void statistic( int *a, int n, int *posinum_ptr, int *neganum_ptr){
	int *p=a;
	int cnt1=0,cnt2=0;
	for(p=a;p<a+n;p++){
		if(*p != 0){
			if(*p>0){
				cnt1++;
			}else{
				cnt2++;
			}
		}
	}
	*posinum_ptr= cnt1;
	*neganum_ptr= cnt2;
}
