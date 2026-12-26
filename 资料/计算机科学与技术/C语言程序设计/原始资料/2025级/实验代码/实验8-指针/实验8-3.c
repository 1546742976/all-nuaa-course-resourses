#include <stdio.h>

void moveLeft(int *a, int n);
void rotateLeft(int *a, int n, int k);

int main(){
	int a[8]={2,3,4,5,6,7,8,9};
	int *p=a;
	int k;
	int n=8;
	printf("Please input a number:\n");
	scanf("%d",&k);
	rotateLeft(a,n,k);
	printf("Leftmoving %d \n",k);
	for(p=a;p<a+n;p++){
		printf("%-2d",*p);
	}
	printf("\n");
	return 0;
}

void moveLeft(int *a, int n){
	int t;
	int *p,*q,*end;
	p=a;
	t=*p;
	end=a+n;
	q=a+1;
	while(q<end){
		*p=*q;
		p++;
		q++;
	}
	*p=t;
}

void rotateLeft(int *a, int n, int k){
	int i=1;
	for(i=1;i<=k;i++){
		moveLeft(a,n);
	}
}
