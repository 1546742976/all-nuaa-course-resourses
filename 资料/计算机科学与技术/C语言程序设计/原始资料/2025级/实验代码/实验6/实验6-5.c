#include <stdio.h>

void output(int a[], int n);
int deleteElement(int a[], int n, int x);

void output(int a[], int n){
	int i;
	for(i=0;i<n;i++){
		printf("%d\t",a[i]);
	}
	printf("\n");
	
} 

int deleteElement(int a[], int n, int x){
	int i,k=0;
	for(i=0;i<n;i++){
		if(a[i] != x){
			a[k]=a[i];
			k++;
		}
	}
	return k;
}

int main(){
	int a[6]={9,5,6,7,8,5};
	int n=6,x,t;
	output(a,n);
	printf("ÊäÈë´ıÉ¾³ıÔªËØ£º\n");
	scanf("%d",&x);
	t=deleteElement(a,n,x);
	output(a,t);
	return 0;
}
